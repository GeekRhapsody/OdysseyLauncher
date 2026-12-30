"""The console theme's Super Cassette Vision system model (godot/themes/console/models/systems/scv.glb): Epoch's Super Cassette Vision of 1984, its 1P controller lying in
front of it on its cord, the 2P one in its bay under the smoked flap.

Built in Blender from the real console's measurements (scv_layout.py). The case is one bent outline, rounded at its edges, over a set-in base; the bay, the cords' notches and
the panel's wells are cut into it. The flap is clear smoked plastic and is drawn so: a see-through material (alphaMode BLEND, docs/ARCHITECTURE.md A7, "See-through materials"),
nearly solid from outside and clear from inside, as the shut one hides its bay in every photograph and the open one shows the panel behind it. The way each part faces and the
shade in the hollows (relief.shade) are baked into the vertex colours.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), the slot's two dust flaps, POWER's slide, the smoked flap,
the 2P controller (its stick and caps riding it) and the cord it's lifted on. No photograph shows a light on the console, so there is none.

The `focused` clip (8 s, looping) plays a cartridge (Nebula Swarm, a made-up game): it turns once to show its label and drops in through the dust flaps; POWER slides on; the
smoked flap swings up, and the 2P controller comes out to be played, its stick and both its orange buttons; then everything goes back.

Three materials (print, gloss, smoke) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/scv_print.py <images>
    blender --background --python tools/console-models/scv.py -- <images> godot/themes/console/models/systems/scv.glb
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scv_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth, wobble  # noqa: E402
from colecovision import diced, level, spread, tube  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, material, prism_x  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402
from sg1000_layout import cast  # noqa: E402

ROUGHNESS = dict(print=0.62, gloss=0.42, smoke=0.25)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.06                                                   # how far what lies on a face stands out of it
KEEPS = {"stick": 0.6, "slotflap": 0.6, "white": 0.84, "cap": 0.8, "pad": 0.72, "key": 0.8, "base": 0.85}
DARK = {"base", "stick", "tie", "dark", "slotflap", "key", "button"}    # the tones the launcher's warm light from below shows on (sg1000_layout.cast)       # the least of its colour a tone keeps: a gap about a pixel wide in the grid breaks up into dots if it's too dark


def tint(obj, mat, tone):
    return coloured(obj, mat, ATLAS, tone)


def printed(obj, mat, name, place, faces=lambda c, n, kind: True):
    """The faces take a region of the print: place(co) gives a corner's (across, up) in its view."""
    x0, x1, y0, y1 = L.VIEWS[name]
    uv = ATLAS.uv(name, x1 - x0, y1 - y0)

    def at(co):
        x, y = place(co)
        return uv(min(x1, max(x0, x)) - x0, y1 - min(y1, max(y0, y)))
    paint(obj, mat, at, faces)
    return obj


def from_above(obj, mat, faces=lambda c, n, kind: n.z > 0.9):
    return printed(obj, mat, "top", lambda co: (co.x, co.y), faces)


def cut(obj, cutter, tone, mat):
    """Cuts a hole; the faces it leaves take a tone."""
    mark = bpy.data.materials.get("cut") or material("cut", "#FF00FF", 0.5)
    cutter.data.materials.clear()
    cutter.data.materials.append(mark)
    boolean(obj, cutter)
    paint(obj, mat, ATLAS.swatch(tone), lambda c, n, name: name == "cut")
    obj.data.materials.pop(index=obj.data.materials.find("cut"))
    return obj


def block(x0, x1, y0, y1, z0, z1):
    return box("cutter", x0, x1, y0, y1, z0, z1, None)


# ---- The case --------------------------------------------------------------------------------------------------------------------------

def profile(i):
    """The upper shell's outline (y, z) moved in by i: its front and back upright, its top bent, its lower edge kept."""
    fall = (L.HEIGHT - L.TOP[0][1]) / L.BEND
    return [(i, L.RIM), (L.DEPTH - i, L.RIM), (L.DEPTH - i, L.HEIGHT - i), (L.BEND, L.HEIGHT - i), (i, L.HEIGHT - i - (L.BEND - i) * fall)]


def turned(line, r, corners, steps=4):
    """An outline with some corners rounded."""
    out = []
    for k, p in enumerate(line):
        if k not in corners:
            out.append(p)
            continue
        a, b, c = (Vector(line[(k + d) % len(line)]) for d in (-1, 0, 1))
        u, v = (a - b).normalized(), (c - b).normalized()
        half = u.angle(v) / 2
        reach = r / math.tan(half)
        middle = b + (u + v).normalized() * r / math.sin(half)
        start, end = b + u * reach - middle, b + v * reach - middle
        turn = start.angle_signed(end)
        for i in range(steps + 1):
            w = -turn * i / steps
            out.append(tuple(middle + Vector((start.x * math.cos(w) - start.y * math.sin(w), start.x * math.sin(w) + start.y * math.cos(w)))))
    return out


def pit():
    """The bay, as a cutter: its front wall leans in under the lip as the base's front does."""
    (foot, rim), low, deep = L.BASE["front"], L.BAY["floor"], L.LIP["deep"]
    front = lambda z: foot + (rim - foot) * z / L.RIM + deep - rim  # noqa: E731
    return prism_x("cutter", [(front(low), low), (L.BAY["back"], low), (L.BAY["back"], 60.0), (deep, 60.0), (deep, L.RIM)], -L.CHEEK, L.CHEEK, None)


def shell(m):
    """The upper shell: its outline carried across, drawn in at both ends to round them; the bay, the notches and the wells cut into it."""
    mat, r, rings = m["print"], L.EDGE, []
    ends = [(L.HALF - r + r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in (0, 22, 45, 68, 90)]
    for x, i in [(-x, i) for x, i in reversed(ends)] + ends:
        rings.append([(x, y, z) for y, z in turned(profile(i), max(0.02, r - i), (2, 4))])
    body = tint(solid("scv", rings, mat), mat, "case")
    y1, lip = L.BAY["back"], L.LIP
    cut(body, block(-L.CHEEK, L.CHEEK, -5.0, y1, lip["top"], 80.0), "bay", mat)
    cut(body, pit(), "bay", mat)
    a, b = lip["notch"]
    for x0, x1 in ((-b, -a), (a, b)):
        cut(body, block(x0, x1, -5.0, 20.0, lip["low"], 60.0), "edge", mat)
    for part, tone, low in ((L.SLOT, "dark", 17.0), (L.SWITCH, "white", L.SWITCH["floor"]), (L.RESET, "white", 41.0), (L.PAUSE, "white", 41.0), (L.TRAY, "white", L.TRAY["floor"])):
        x0, x1, b0, b1 = part["hole"]
        cut(body, block(x0, x1, b0, b1, low, 60.0), tone, mat)
    diced(body, (-122.0, -60.0, -20.0, 20.0, 60.0, 122.0), (30.0, 64.9, 90.0, 100.0, 135.0, 156.0, 178.0))
    from_above(body, mat, lambda c, n, name: n.z > 0.99 and c.y > y1 and c.z > L.TRAY["floor"] - 0.2)
    printed(body, mat, "wall", lambda co: (5.0, co.z), lambda c, n, name: abs(n.z) < 0.3 and (abs(c.x) > L.HALF - 1.5 or c.y < 0.1 or c.y > L.DEPTH - 0.1))
    return [smoothed(body, 32.0)]


def drop(obj, gone):
    """Takes away the faces whose middle gone(c) accepts."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if gone(f.calc_center_median())], context="FACES")
    bm.to_mesh(obj.data)
    bm.free()


def base(m):
    """The set-in base, its front leaning out from the foot; the bay goes down into it. Its back carries the plate with the sockets."""
    mat, b = m["print"], L.BASE
    foot, rim = b["front"]

    def ring(i, z):
        front = foot + (rim - foot) * z / L.RIM + i
        return level(rounded(0.0, (front + b["back"] - i) / 2, 2 * (b["half"] - i), b["back"] - i - front, 3.0, 3), z)
    body = tint(solid("scv", [ring(b["round"], 0.0), ring(0.7, 0.7), ring(0.0, b["round"]), ring(0.0, L.RIM + 0.5)], mat), mat, "base")
    cut(body, pit(), "bay", mat)
    drop(body, lambda c: c.z > L.RIM + 0.4)
    diced(body, (-60.0, 0.0, 60.0), (50.0, 100.0, 150.0))
    plate = box("scv", -37.4, 72.0, b["back"] - 4.0, L.DEPTH + 0.3, 7.6, 35.6, mat)
    tint(plate, mat, "case")
    printed(plate, mat, "back", lambda co: (-co.x, co.z), lambda c, n, name: n.y > 0.9)
    return [smoothed(body, 40.0), plate]


def frame(m, part, high, r):
    """A white frame standing a little proud round a hole, its top printed."""
    mat, (x0, x1, y0, y1), (a0, a1, b0, b1) = m["print"], part["frame"], part["hole"]
    outer = lambda i: rounded((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 2 * i, y1 - y0 - 2 * i, max(0.3, r - i), 3)  # noqa: E731
    inner = lambda i: rounded((a0 + a1) / 2, (b0 + b1) / 2, a1 - a0 + 2 * i, b1 - b0 + 2 * i, 0.3 + i, 3)  # noqa: E731
    rows = [level(outer(0.0), L.HEIGHT - 0.2), level(outer(0.0), L.HEIGHT + high - 0.3), level(outer(0.4), L.HEIGHT + high), level(inner(0.4), L.HEIGHT + high), level(inner(-ON), L.HEIGHT + high - 0.4),
            level(inner(-ON), L.HEIGHT - 3.0)]
    ring = tint(strip("scv", rows, mat, closed=True), mat, "white")
    return smoothed(from_above(ring, mat), 40.0)           # printed, so that the thin frames are softened when they're small


def key(name, x, y, foot, top, z0, z1, mat, tone):
    """A key about (x, y), narrower at its top."""
    (w0, d0), (w1, d1) = foot, top
    ring = lambda w, d, z, r: level(rounded(x, y, w, d, r, 2), z)  # noqa: E731
    return smoothed(tint(solid(name, [ring(w0, d0, z0, 0.6), ring(w1 + 0.5, d1 + 0.5, z1 - 0.5, 0.6), ring(w1, d1, z1, 0.6)], mat), mat, tone), 35.0)


def controls(m):
    """What stands in the panel and stays still: the frames, the SELECT keys, RESET, PAUSE and the tongue in the cassette's slot."""
    mat, k, parts = m["print"], L.KEYS, []
    for part, high, r in ((L.SLOT, L.SLOT["proud"], 2.0), (L.SWITCH, 0.4, 0.7), (L.RESET, 0.4, 0.7), (L.PAUSE, 0.4, 0.7), (L.TRAY, 0.4, 0.7)):
        parts.append(frame(m, part, high, r))
    for y in k["y"]:
        for x in k["x"]:
            one = key("scv", x, y, k["foot"], k["top"], L.TRAY["floor"] - 0.2, k["height"], mat, "key")
            parts.append(from_above(one, mat, lambda c, n, kind: n.z > -0.5))
    for part in (L.RESET, L.PAUSE):
        x0, x1, y0, y1 = part["hole"]
        size = x1 - x0 - 0.8, y1 - y0 - 0.8
        parts.append(from_above(key("scv", (x0 + x1) / 2, (y0 + y1) / 2, size, size, 40.8, L.BUTTON, mat, "button"), mat))
    x0, x1, y = L.SLOT["tongue"]
    back = L.SLOT["hole"][3] + 0.4
    tongue = solid("scv", [level([(x0 - 3.0, back), (x1 + 3.0, back), (x1, y), (x0, y)], z) for z in (L.HEIGHT - 1.9, L.HEIGHT + L.SLOT["proud"] - 0.5)], mat)
    parts.append(tint(tongue, mat, "white"))
    return parts


def dust_flaps(m):
    """The slot's two dust flaps, each about its hinge along the slot's front or back edge."""
    s, out = L.SLOT, {}
    x0, x1, y0, y1 = s["hole"]
    for name, hinge, end in (("flap_front", y0 + 0.2, s["middle"] - 0.15), ("flap_back", y1 - 0.2, s["middle"] + 0.15)):
        part = tint(box(name, x0 + 0.3, x1 - 0.3, *sorted((hinge, end)), s["flaps"] - 1.2, s["flaps"], m["print"]), m["print"], "slotflap")
        at = Vector((0.0, hinge, s["flaps"] - 1.0))
        part.data.transform(Matrix.Translation(-at))
        out[name] = (part, at)
    return out


def slide(m):
    """POWER's slide: a ribbed knob on a plate that fills the well, at OFF."""
    s, mat = L.SWITCH, m["print"]
    (x0, x1), (_, _, y0, y1) = s["knob"], s["hole"]
    low = s["floor"]
    plate = tint(box("power", x0 - 8.0, x1 + 8.0, y0 + 0.3, y1 - 0.3, low + 0.2, low + 0.8, mat), mat, "button")
    line = [(x0, low), (x1, low), (x1, low + 3.6), (x1 - 0.8, low + 4.4), (x1 - 1.9, low + 4.4), (x1 - 2.3, low + 3.7), (x0 + 2.3, low + 3.7), (x0 + 1.9, low + 4.4), (x0 + 0.8, low + 4.4), (x0, low + 3.6)]
    knob = tint(solid("power", [[(x, y, z) for x, z in line] for y in (y1 - 0.4, y0 + 0.4)], mat), mat, "button")
    for part in (plate, knob):                              # the plate stays under the frame however far it slides
        part.data.transform(Matrix.Translation((-(x0 + x1) / 2, 0.0, 0.0)))
    drop(plate, lambda c: c.z < low + 0.4)
    return knob, plate, Vector(((x0 + x1) / 2, 0.0, 0.0))


# ---- The smoked flap ------------------------------------------------------------------------------------------------------------------

def offset(line, d):
    """An open line of (y, z) points moved d to its left, its corners mitred."""
    out, points = [], [Vector(p) for p in line]
    for k, p in enumerate(points):
        ways = [(b - a).normalized() for a, b in ((points[max(0, k - 1)], p), (p, points[min(len(points) - 1, k + 1)])) if (b - a).length > 0]
        n = [Vector((-w.y, w.x)) for w in ways]
        middle = sum(n, Vector((0.0, 0.0))) / len(n)
        out.append(tuple(p + middle * d / middle.length_squared))
    return out


def flap(m):
    """The smoked flap about its pins: its outer face printed (nearly solid), its inner face and edges clear; two hooks inside its front edge."""
    f, mat = L.FLAP, m["smoke"]
    outer, w = f["line"], f["half"]
    inner = offset(outer, f["thick"])
    along = [0.0]
    for a, b in zip(outer, outer[1:]):
        along.append(along[-1] + math.dist(a, b))
    xs = spread(-w, w, 60.0)
    face = strip("flap", [[(x, y, z) for x in xs] for y, z in outer], mat)
    top = {tuple(round(v, 3) for v in p): along[-1] - s for p, s in zip(outer, along)}
    printed(face, mat, "smoke", lambda co: (co.x, top[(round(co.y, 3), round(co.z, 3))]))
    under = tint(strip("flap", [[(x, y, z) for x in reversed(xs)] for y, z in inner], mat), mat, "clear")
    rim = []
    for (a, b), (c, d) in zip(zip(outer, outer[1:]), zip(inner, inner[1:])):
        rim += [([(s * w, *a), (s * w, *b), (s * w, *d), (s * w, *c)], (s, 0, 0)) for s in (-1, 1)]
    for k, way in ((0, (0, 1, 0)), (-1, (0, 0, -1))):
        rim.append(([(-w, *outer[k]), (w, *outer[k]), (w, *inner[k]), (-w, *inner[k])], way))
    edge = tint(quads("flap", rim, mat), mat, "edge")
    if sum(p.normal.z * p.area for p in face.data.polygons) < 0:
        face.data.flip_normals()
    if sum(p.normal.z * p.area for p in under.data.polygons) > 0:
        under.data.flip_normals()
    solids = []
    for s in (-1, 1):
        solids.append(tint(box("flap", s * 49.0 - 2.0, s * 49.0 + 2.0, 5.8, 9.8, 26.6, 31.2, m["print"]), m["print"], "edge"))
        arm = [(f["pin"][0] - 1.5 + 2.7 * math.cos(a), f["pin"][1] - 1.8 + 2.7 * math.sin(a)) for a in [2 * math.pi * k / 12 for k in range(12)]]
        solids.append(tint(prism_x("flap", arm, *sorted((s * (w - 3.4), s * (w - 0.4))), m["print"]), m["print"], "edge"))
    whole = join([smoothed(face, 5.0), under, edge, *solids], "flap")
    pin = Vector((0.0, *f["pin"]))
    whole.data.transform(Matrix.Translation(-pin))
    return whole, pin


# ---- The controllers, in their own frame ------------------------------------------------------------------------------------------------

def down(v):
    """How far along the controller's own y a place v down it is: its foot is towards -y."""
    return (L.PAD["long"][0] + L.PAD["long"][1]) / 2 - v


def pad_body(m, name):
    """A controller's body: its edges rounded, cut away for the caps, its face and its ribbed sides printed, the joint round it."""
    p, mat = L.PAD, m["print"]
    w, (v0, v1), h = p["half"], p["long"], p["top"]
    y0, y1 = down(v1), down(v0)
    plan = lambda i, z, r=3.0: level(rounded(0.0, (y0 + y1) / 2, 2 * (w - i), y1 - y0 - 2 * i, max(0.6, r - i), 3), z)  # noqa: E731
    body = tint(solid("pad", [plan(1.6, 0.0), plan(0.5, 0.6), plan(0.0, 2.0), plan(0.0, h - 3.0), plan(0.4, h - 1.5), plan(1.4, h - 0.4), plan(3.0, h)], mat), mat, "pad")
    for s in (-1, 1):
        cut(body, block(*sorted((s * p["tab"], s * 40.0)), down(p["cap"][1]), y1 + 5.0, -5.0, 40.0), "pad", mat)
    face = lambda co: (co.x, L.VIEWS[name][3] - 2.4 - (down(0.0) - co.y))  # noqa: E731
    diced(body, (0.0,), (-20.0, 5.0))
    printed(body, mat, name, face, lambda c, n, kind: n.z > 0.99 and c.z > h - 0.1)
    printed(body, mat, "ribs", lambda co: (down(0.0) - co.y, co.z), lambda c, n, kind: n.z > -0.5 and c.z < h - 0.1 and (abs(c.x) > w - 3.1 or c.y < y0 + 3.1))
    parts = [smoothed(body, 35.0)]
    x, y = 6.5, down(v0)                                    # the sleeve its cord comes out of
    parts.append(tint(box("pad", -x, x, y - 1.0, y + 2.6, 4.0, 13.0, mat), mat, "pad"))
    return parts


def outward(obj):
    """Turns a closed part's faces out."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def cap(m, side):
    """An orange button: it wraps the controller's corner, its ribs printed, its outer end cut off."""
    p, mat = L.PAD, m["gloss"]
    (v0, v1), w, h, x0 = p["cap"], p["half"] + 0.3, p["top"] + 0.4, p["tab"] + 0.4
    y0, y1 = down(v1 - 0.4), down(v0)

    def plan(i, z):
        return level([(x0 + min(i, 0.4), y0), (w - i, y0), (w - i, y1 - 7.0), (w - 1.6 - i * 0.7, y1 - 1.6 - i * 0.4), (w - 5.0, y1 - i), (x0 + min(i, 0.4), y1 - i)], z)
    body = solid("cap", [plan(1.2, 0.4), plan(0.0, 1.4), plan(0.0, h - 2.6), plan(0.4, h - 1.2), plan(1.4, h - 0.3), plan(2.8, h)], mat)
    whole = smoothed(tint(body, mat, "cap"), 35.0)
    if side < 0:
        whole.data.transform(Matrix.Scale(-1.0, 4, (1.0, 0.0, 0.0)))
    outward(whole)
    return printed(whole, mat, "cap", lambda co: (down(0.0) - co.y, 2.5), lambda c, n, kind: abs(n.y) < 0.6)


def stick(m):
    """The stick about its pivot, on the controller's face: its boot, a cone, and the glossy knob, dished on top."""
    s, mat = L.STICK, m["gloss"]
    at = Vector((0.0, down(L.PAD["stick"]), L.PAD["top"]))
    boot = tint(lathe("stick", s["boot"], mat, 28), mat, "stick")
    knob = tint(lathe("stick", [*s["knob"], (3.6, 33.0), (2.6, 32.5), (0.0, 32.4)], mat, 24), mat, "stick")
    whole = join([smoothed(boot, 40.0), smoothed(knob, 28.0)], "stick")
    whole.data.transform(Matrix.Translation((0.0, 0.0, -at.z)))
    return whole, at


def controller(m, name, place):
    """A controller standing at place: its body, its two caps and its stick, each about its own origin there."""
    turn = place.to_3x3().to_4x4()
    body = join(pad_body(m, name), "pad")
    caps = [cap(m, side) for side in (-1, 1)]
    knob, at = stick(m)
    for part in (body, *caps, knob):
        part.data.transform(turn)
    return body, caps, knob, place.to_3x3() @ at


def stood(x, y, z, turn):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")


# ---- The cords --------------------------------------------------------------------------------------------------------------------------

def cord(m, name, points, steps=6):
    return tint(tube(name, [Vector(p) for p in curve(points, steps)], L.CORD, 10, m["print"]), m["print"], "cord")


def cords(m, out):
    """The 1P cord, from its block through the left notch and round to the controller's end; the 2P one coiled in the bay in front of its controller, tied."""
    c, z = L.CLAMP, L.CORD + 0.2
    front, floor = c["y"][0], L.BAY["floor"] + L.CORD
    exit_ = out @ Vector((0.0, down(L.PAD["long"][0]) + 2.0, 8.5))
    ahead = out @ Vector((0.0, down(L.PAD["long"][0]) + 13.0, 7.0))
    x = -sum(L.LIP["notch"]) / 2
    first = cord(m, "cord", [(-6.0, front + 1.0, 8.0), (-8.0, front - 10.0, 7.0), (-14.0, 28.0, 8.0), (x, 12.0, L.LIP["low"] + 1.6), (x, 2.0, L.LIP["low"] + 2.8), (x, -5.0, L.LIP["low"] + 0.6), (x - 3.0, -13.0, 12.0),
                             (x - 11.0, -21.0, 4.6), (x - 24.0, -24.0, z), (x - 38.0, -20.5, z), (x - 50.0, -15.5, z), (ahead.x + 3.0, -15.5, z + 0.5), (ahead.x - 4.0, -22.0, z + 1.5), tuple(ahead), tuple(exit_)], 5)
    loops = [(6.0, front + 1.0, 8.0), (9.0, front - 12.0, 7.0), (22.0, 27.0, floor), (56.0, 27.5, floor + 1.0), (92.0, 25.5, floor), (102.0, 20.5, floor + 3.0), (92.0, 15.5, floor + 5.0), (56.0, 18.5, floor + 5.5),
             (20.0, 23.0, floor + 6.0), (10.0, 18.5, floor + 8.0), (20.0, 14.0, floor + 6.0), (56.0, 16.0, floor + 10.0), (90.0, 17.5, floor + 9.0), (98.0, 22.0, floor + 8.0), (88.0, 26.5, floor + 7.0), (56.0, 23.5, floor + 9.5),
             (24.0, 27.5, floor + 8.0), (13.0, 34.0, 9.0), (12.0, 44.0, 9.5)]
    tie = tint(solid("tie", [[(px, 21.4 + 8.8 * math.cos(a), floor + 5.6 + 7.8 * math.sin(a)) for a in [2 * math.pi * k / 14 for k in range(14)]] for px in (54.5, 57.5)], m["print"]), m["print"], "tie")
    return [first, cord(m, "cord", loops, 4), smoothed(tie, 40.0)], Vector(loops[-1])


def clamp(m):
    """The block both cords come out of, against the bay's back wall."""
    c = L.CLAMP
    part = tint(box("clamp", -c["half"], c["half"], *c["y"], L.BAY["floor"] - 0.1, c["top"], m["print"]), m["print"], "white")
    bevel(part, 1.6, segments=2, angle=40)
    tint(part, m["print"], "white")
    low = tint(box("clamp", -12.0, 12.0, c["y"][0] - 5.0, c["y"][0] + 2.0, L.BAY["floor"] - 0.1, 12.5, m["print"]), m["print"], "white")
    return [smoothed(part, 40.0), low]


# ---- The cartridge ----------------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge about its foot's middle, its label in front and over its top edge; the hollow in its back that the slot's tongue goes into."""
    c, mat = L.CART, m["print"]
    (w, t, h), r = c["size"], c["corner"]
    line = turned([(-t / 2, 0.0), (t / 2, 0.0), (t / 2, h), (-t / 2, h)], r, (2, 3), 4)
    body = tint(solid("cartridge", [[(x, y, z) for y, z in (line if abs(x) < w / 2 - 0.1 else [(y * 0.94, min(z, h - 0.6)) for y, z in line])] for x in (-w / 2, -w / 2 + 0.7, w / 2 - 0.7, w / 2)], mat), mat, "cart")
    x0, x1, y = L.SLOT["tongue"]
    middle = sum(L.SLOT["hole"][:2]) / 2
    cut(body, block(x0 - middle - 3.6, x1 - middle + 3.6, t / 2 - 3.4, t, -5.0, 36.0), "cart", mat)
    parts = [smoothed(body, 35.0)]
    wide, front, over = c["label"]
    path = [(-t / 2 - ON, h - front), *[(y_ + (-ON if y_ < -t / 2 + r - 0.01 else 0.0), z + (ON if z > h - r + 0.01 else 0.0)) for y_, z in line[-5:][::-1]][::-1]]
    path = [path[0], *sorted(path[1:], key=lambda q: q[0] + q[1])]
    path.append((path[-1][0] + 1.0, h + ON))
    runs = [0.0]
    for a, b in zip(path, path[1:]):
        runs.append(runs[-1] + math.dist(a, b))
    end = path[-1][0] + (front + over - runs[-1])
    path.append((end, h + ON))
    runs.append(front + over)
    label = strip("cartridge", [[(x, y_, z) for x in (-wide / 2, wide / 2)] for y_, z in path], mat)
    where = {(round(y_, 3), round(z, 3)): s for (y_, z), s in zip(path, runs)}
    printed(label, mat, "label", lambda co: (co.x, where[(round(co.y, 3), round(co.z, 3))]))
    if label.data.polygons[0].normal.y > 0:
        label.data.flip_normals()
    parts.append(smoothed(label, 50.0))
    for s in (-1, 1):                                       # the ribs for the fingers
        for k in range(6):
            z = h - 8.0 - 2.6 * k
            parts.append(tint(box("cartridge", *sorted((s * (w / 2 - 1.0), s * (w / 2 + 0.35))), -t / 2 + 1.2, t / 2 - 1.2, z - 0.65, z + 0.65, mat), mat, "cart"))
    slot = L.SLOT["hole"]
    return join(parts, "cartridge"), Vector((middle, sum(slot[2:]) / 2, L.HEIGHT + L.SLOT["proud"] + c["out"] - h))


# ---- The light in it --------------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    u, v = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = u * L.ATLAS, (1 - v) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces in the set (scv_layout.lit) over its shade, and takes the launcher's lights' own colour out. The smoked flap keeps its print's own light."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            if mesh.materials[p.material_index].name == "smoke":
                for i in p.loop_indices:
                    layer.data[i].color = (1.0, 1.0, 1.0, 1.0)
                continue
            tone = tone_at(mesh, p)
            least = KEEPS.get(tone, 0.82 if tone is None else 0.0)    # None: printed
            for i in p.loop_indices:
                v = max(least, layer.data[i].color[0]) * L.lit(normals[i])
                layer.data[i].color = (*(v * k for k in cast(normals[i], tone in DARK)), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

ABOVE = 46.0                 # how high over its seat the cartridge turns


def tap(f, f0, hold=2):
    return smooth(phase(f, f0, f0 + 2)) * (1 - smooth(phase(f, f0 + 2 + hold, f0 + 5 + hold)))


def cartridge_at(f):
    if f < 6 or f >= 230:
        return Pose(scale=HIDDEN)
    if f < 30:
        return Pose(z=ABOVE, spin=360.0 * smooth(phase(f, 12, 28)), scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 14)))
    if f < 200:
        return Pose(z=ABOVE * (1 - ease_in(phase(f, 30, 40))) + 0.8 * abs(wobble(f, 40, 1.0, 9.0, 3.0)))
    return Pose(z=ABOVE * ease_out(phase(f, 206, 220)), scale=max(HIDDEN, 1 - ease_in(phase(f, 220, 230))))


def pad_at(f):
    """The 2P controller: straight up out of its bay, then towards the player and tipped, and back the same way."""
    up = smooth(phase(f, 74, 88)) * (1 - smooth(phase(f, 164, 178)))
    out = smooth(phase(f, 80, 96)) * (1 - smooth(phase(f, 156, 172)))
    return Pose(x=-6.0 * out, y=-52.0 * out, z=34.0 * up + 22.0 * out, pitch=30.0 * out, spin=-14.0 * out)


class Lead(Pose):
    """A straight cord drawn along x from where it comes out, turned and drawn out so that its end comes to a place."""

    def __init__(self, long, to):
        super().__init__(axes=(to.length / long, 1.0, 1.0))
        self.turn = Vector((1.0, 0.0, 0.0)).rotation_difference(to)

    def rotation(self):
        return self.turn


def timeline_for(rest, plug, start, long):
    """The clip. rest: where the 2P controller lies; plug: where its cord goes in, against that; start: where the cord comes out of the coil."""
    def timeline(f):
        push = 80.0 * smooth(phase(f, 34, 39)) * (1 - smooth(phase(f, 210, 217)))
        lift = smooth(phase(f, 56, 76)) * (1 - smooth(phase(f, 178, 196)))
        pad, t = pad_at(f), phase(f, 98, 156)
        play = math.sin(math.pi * t) ** 0.5 if 0.0 < t < 1.0 else 0.0
        to = rest + pad.offset + pad.rotation() @ plug - start
        poses = {"cartridge": cartridge_at(f), "flap_front": Pose(pitch=-push), "flap_back": Pose(pitch=push), "pad_2p": pad, "lead": Lead(long, to),
                 "power": Pose(x=L.SWITCH["travel"] * smooth(phase(f, 46, 52)) * (1 - smooth(phase(f, 198, 204)))),
                 "flap": Pose(pitch=-L.FLAP["open"] * lift - wobble(f, 76, 2.4, 12.0, 6.0)),
                 "stick": Pose(pitch=15.0 * play * math.sin(2 * math.pi * 3 * t), roll=17.0 * play * math.sin(2 * math.pi * 4 * t + 0.6))}
        for name, taps in (("cap_a", (104, 122, 143)), ("cap_b", (112, 132, 150))):
            way = -1.0 if name == "cap_a" else 1.0
            poses[name] = Pose(y=-way * 1.5 * max(tap(f, f0) for f0 in taps))
        return poses
    return timeline


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def see_through(mat):
    """The flap's opacity is its print's alpha; Blended is what the glTF exporter writes as alphaMode BLEND."""
    nodes = mat.node_tree.nodes
    mat.node_tree.links.new(nodes["Image Texture"].outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    mat.surface_render_method = "BLENDED"


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "scv_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))
    see_through(m["smoke"])

    out, bed = stood(*L.OUT[:2], 0.0, L.OUT[2]), stood(*L.IN, L.BAY["floor"], 90.0)
    still = shell(m) + base(m) + controls(m) + clamp(m)
    ropes, start = cords(m, out)
    body, caps, knob, at = controller(m, "pad1", out)
    knob.data.transform(Matrix.Translation(at))
    for part in (body, *caps, knob):
        part.data.transform(Matrix.Translation(out.translation))
    still += [body, *caps, knob, *ropes]
    body, caps, knob, at = controller(m, "pad2", bed)
    lying = bed.translation.copy()
    parts = {"pad_2p": (body, lying), "stick": (knob, at, "pad_2p"), "cap_a": (caps[0], Vector(), "pad_2p"), "cap_b": (caps[1], Vector(), "pad_2p")}
    plug = bed.to_3x3() @ Vector((0.0, down(L.PAD["long"][0]) + 2.0, 8.5))
    long = (lying + plug - start).length
    parts["lead"] = (tint(tube("lead", [Vector((0.0, 0.0, 0.0)), Vector((long, 0.0, 0.0))], L.CORD, 10, m["print"]), m["print"], "cord"), start)
    parts["cartridge"] = cartridge(m)
    parts.update(dust_flaps(m))
    knob, plate, seat = slide(m)
    plate.data.transform(Matrix.Translation(seat + Vector((L.SWITCH["travel"] / 2, 0.0, 0.0))))
    trim(plate, *L.SWITCH["hole"][:2])
    still.append(plate)
    parts["power"] = (knob, seat)
    parts["flap"] = flap(m)

    for spec in parts.values():
        spec[0].location = spec[1] + (lying if len(spec) > 2 else Vector())
    seated = [spec[0] for name, spec in parts.items() if name not in ("cartridge", "flap", "lead")]
    shade(still + seated, still + seated, reach=26.0, strength=0.6, rays=64, ground=0.0)
    shade([parts[name][0] for name in ("cartridge", "flap", "lead")], [], strength=0.0)
    lit(still + [spec[0] for spec in parts.values()])
    whole = join(still, "scv")
    timeline = timeline_for(lying, plug, start, long)
    finish("scv", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Super Cassette Vision", shaded=True)


def trim(obj, x0, x1):
    """Keeps what of a part lies between two planes."""
    diced(obj, (x0, x1))
    drop(obj, lambda c: not x0 < c.x < x1)


if __name__ == "__main__":
    main()
