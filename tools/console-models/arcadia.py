"""The console theme's Arcadia 2001 system model (godot/themes/console/models/systems/arcadia.glb): Emerson's Arcadia 2001, its two controllers
lying in its top, their coiled cords behind it.

Built in Blender from the real one's measurements (arcadia_layout.py: its photographs' cameras solved with its shape). The case is one solid
through its outlines, leaning in over its wood grain band, its top cut to the real one's slope and level; the bays, the grille's and the silver
panel's beds and the cartridge slot are cut into it, the slot's frame stands on it, two flaps close it. A controller is its joystick's block, its
keypad between two rails and its sloping head, the spun metal disc and its stick on their own.

The way each face turns to the light (colecovision_layout.plastic) and the shade in the hollows (relief.shade) are baked into the vertex colours,
so the dark brown keeps its shape on a dark grid. Its only light is the real one's red POWER ON lamp, lit while it plays.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in the slot, shrunk to nothing), the slot's two
flaps, POWER, START, the lit lamp (shrunk to nothing) and the right controller's disc with its stick.

The `focused` clip (8 s, looping) plays a cartridge: it drops into the slot, pushing the flaps down, POWER goes in and the lamp comes on, START
begins the game and the stick is swung about; POWER again, the lamp goes out, and the cartridge rises out and goes.

Two materials (case, metal) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/arcadia_print.py artifacts/made-up-games artifacts/arcadia
    blender -b --factory-startup --python tools/console-models/arcadia.py -- artifacts/arcadia godot/themes/console/models/systems/arcadia.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcadia_layout as L  # noqa: E402
from amiga import paint, rounded, solid  # noqa: E402
from card import Atlas, coloured, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from colecovision import diced, level, paced, spread, tap, tube  # noqa: E402
from mega_drive_cartridge import bevel, boolean, box, join, material, prism_x  # noqa: E402
from nes_kit import quads  # noqa: E402
from relief import lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.55, metal=0.42)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
ON = 0.08                                                   # how far what lies on a face stands out of it
THIN = dict(console=0.42, controller=0.42, cord=0.55, core=0.55, band=1.0, under=0.3, rubber=0.6, rail=0.78, cartridge=0.85)   # the least of its colour each shows: a gap about a pixel wide in the grid breaks up into dots if it's too dark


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


def cut(obj, cutter, tone, mat):
    """Cuts a hole; the faces it leaves take a tone."""
    mark = bpy.data.materials.get("cut") or material("cut", "#FF00FF", 0.5)
    cutter.data.materials.clear()
    cutter.data.materials.append(mark)
    boolean(obj, cutter)
    paint(obj, mat, ATLAS.swatch(tone), lambda c, n, name: name == "cut")
    obj.data.materials.pop(index=obj.data.materials.find("cut"))
    return obj


def bent(outline, height):
    """An outline standing at height(x, y)."""
    return [(x, y, height(x, y)) for x, y in outline]


def plan(half, y0, y1, r, steps=3):
    return rounded(0.0, (y0 + y1) / 2, 2 * half, y1 - y0, r, steps)


# ---- The console ---------------------------------------------------------------------------------------------------------------------

ON_PANEL = Matrix.Translation((0.0, *L.PANEL["front"])) @ Matrix.Rotation(math.atan2(L.PANEL["back"][1] - L.PANEL["front"][1], L.PANEL["back"][0] - L.PANEL["front"][0]), 4, "X")
PRESS = ON_PANEL.to_3x3() @ Vector((0.0, 0.0, -1.0))        # a button's way in


def hull(mat):
    """The case's walls, leaning in from its band, cut off at its top's outline."""
    rows = [level(plan(L.WIDTH / 2 - i, i, L.DEPTH - i, max(1.6, L.CORNER - i * 0.95), 7), z) for z, i in L.WALL]
    walls = solid("console", rows, mat)
    (y0, z0), (y1, _) = L.EDGE, L.SLOPE[1]
    line = [(-20.0, z0 - 10.0), (y0, z0), (L.EDGE_TOP, L.top_at(L.EDGE_TOP)), (y1, L.top_at(y1)), (y1 + 12.0, L.LEVEL), (200.0, L.LEVEL), (200.0, 90.0), (-20.0, 90.0)]
    boolean(walls, prism_x("roof", line, -170.0, 170.0, mat))
    return walls


def bed(rim, floor):
    """A sunk bed's cutter: its floor's outline, its rim's on the top, and on out above it. Each is (half, y0, y1, r, height)."""
    (fh, f0, f1, fr, fz), (rh, r0, r1, rr, rz) = floor, rim
    low, high = bent(plan(fh, f0, f1, fr), fz), bent(plan(rh, r0, r1, rr), rz)
    over = [tuple(b + (b - a) * 1.5 for a, b in zip(p, q)) for p, q in zip(low, high)]
    return solid("bed", [low, high, over], None)


def panel_at(_, y):
    (y0, z0), (y1, z1) = L.PANEL["front"], L.PANEL["back"]
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def case(m):
    """The case: its walls, the bays, the beds and the slot cut into it."""
    mat = m["case"]
    body = tint(hull(mat), mat, "case")
    for way in (-1, 1):
        cut(body, box("bay", *sorted((way * L.BLOCK, way * L.CHEEK)), L.RIM, 200.0, L.FLOOR, 90.0, mat), "floor", mat)
    top = lambda _, y: L.top_at(y)  # noqa: E731
    p, g = L.PANEL, L.GRILLE
    cut(body, bed((*p["bed"], 1.2, top), (p["half"] + 0.3, p["front"][0] - 0.3, p["back"][0] + 0.3, p["r"], lambda x, y: panel_at(x, y) - 0.6)), "case", mat)
    cut(body, bed((*g["bed"], 1.2, top), (g["half"], *g["y"], 1.6, lambda x, y: L.top_at(y) - g["deep"])), "case", mat)
    printed(body, mat, "grille", lambda co: (co.x, co.y), lambda c, n, name: abs(c.x) < g["half"] and g["y"][0] < c.y < g["y"][1] and c.z < L.top_at(c.y) - g["deep"] + 0.1)
    s = L.SLOT
    cut(body, box("slot", -s["x"], s["x"], *s["y"], 0.0, 90.0, mat), "deep", mat)
    diced(body, spread(-120.0, 120.0, 30.0), spread(20.0, 160.0, 28.0))
    return smoothed(body, 17.0)


def band(m):
    """The wood grain band round the foot, its back printed on its own; the slot goes down through it."""
    mat = m["case"]
    part = tint(solid("band", [level(plan(L.WIDTH / 2, 0.0, L.DEPTH, L.CORNER, 5), z) for z in (0.0, L.BAND)], mat), mat, "case")
    cut(part, box("slot", -L.SLOT["x"], L.SLOT["x"], *L.SLOT["y"], L.SLOT["floor"], 60.0, mat), "deep", mat)
    diced(part, spread(-120.0, 120.0, 40.0), (40.0, 85.0, 130.0))
    outside = lambda c: abs(c.x) > L.SLOT["x"] + 1.0 or not L.SLOT["y"][0] - 1.0 < c.y < L.SLOT["y"][1] + 1.0  # noqa: E731
    printed(part, mat, "wood", lambda co: (co.x + 150.0, co.z), lambda c, n, name: n.y < -0.7)
    printed(part, mat, "wood", lambda co: (co.y + 60.0, co.z), lambda c, n, name: abs(n.x) > 0.7 and outside(c))
    printed(part, mat, "back", lambda co: (-co.x, co.z), lambda c, n, name: n.y > 0.7 and outside(c))
    return smoothed(part, 40.0)


def under(m):
    """The tray underneath, its walls sloping in, and its feet."""
    mat, half, (x, y0, y1) = m["case"], L.WIDTH / 2, L.UNDER
    tray = tint(solid("under", [level(plan(half - 2.0, 2.0, L.DEPTH - 2.0, 7.0), 0.0), level(plan(x, y0, y1, 6.0), L.BASE)], mat), mat, "under")
    parts = [smoothed(tray, 30.0)]
    for at in L.FEET["at"]:
        foot = tint(smoothed(lathe("foot", [(L.FEET["r"] - 1.6, L.GROUND), (L.FEET["r"], L.GROUND + 1.2), (L.FEET["r"], L.BASE + 0.2)], mat, 20), 40.0), mat, "rubber")
        cap = tint(quads("sole", [([(6.9 * math.cos(a), 6.9 * math.sin(a), L.GROUND) for a in [2 * math.pi * k / 20 for k in range(20)]], (0, 0, -1))], mat), mat, "rubber")
        for part in (foot, cap):
            part.data.transform(Matrix.Translation((*at, 0.0)))
            parts.append(part)
    return parts


def panel(m):
    """The silver panel, the buttons' frame printed on it."""
    p = L.PANEL
    long = math.hypot(p["back"][0] - p["front"][0], p["back"][1] - p["front"][1])
    face = quads("panel", [([tuple(ON_PANEL @ Vector((x, v, 0.0))) for x, v in rounded(0.0, long / 2, 2 * p["half"], long, p["r"], 3)], (0, 0, 1))], m["metal"])
    return printed(face, m["metal"], "panel", lambda co: (co.x, (ON_PANEL.inverted() @ co).y))


def cap(m, name):
    """A round button, its origin on the panel under its middle."""
    b = L.BUTTONS
    r, h = b["r"], b["top"]
    part = smoothed(lathe(name, [(r, 0.1), (r, h - 0.8), (r - 0.35, h - 0.45), (r * 0.62, h - 0.08), (0.0, h)], m["metal"], 24), 40.0)
    part.data.transform(ON_PANEL.to_3x3().to_4x4())
    return tint(part, m["metal"], "gold"), ON_PANEL @ Vector((b["x"][("reset", "select", "option", "start").index(name)], b["v"], 0.0))


def power(m):
    """POWER, a wide key with rounded edges, its origin on the panel under its middle."""
    x0, x1, v0, v1 = L.POWER["box"]
    w, d, h = x1 - x0, v1 - v0, L.POWER["top"]
    part = solid("power", [level(rounded(0.0, 0.0, w - 2 * i, d - 2 * i, 1.0, 2), z) for i, z in ((0.0, 0.1), (0.0, h - 0.9), (0.3, h - 0.25), (0.9, h))], m["metal"])
    part.data.transform(ON_PANEL.to_3x3().to_4x4())
    return smoothed(tint(part, m["metal"], "power"), 50.0), ON_PANEL @ Vector(((x0 + x1) / 2, (v0 + v1) / 2, 0.0))


def lamp(m, name, tone, more=0.0):
    """The POWER ON lamp's dome, its origin on the panel; more: how much bigger, for the lit one over it."""
    r, h = L.LIGHT["r"] + more, L.LIGHT["top"] + more
    part = lathe(name, [(r, 0.0), (r * 0.94, h * 0.4), (r * 0.66, h * 0.8), (0.0, h)], m["case"], 18)
    part.data.transform(ON_PANEL.to_3x3().to_4x4())
    return tint(smoothed(part, 80.0), m["case"], tone), ON_PANEL @ Vector((L.LIGHT["x"], L.LIGHT["v"], 0.0))


def slot(m):
    """The slot's frame, raised with sloping sides."""
    f, s = L.FRAME, L.SLOT
    outline = lambda half, y0, y1, r, z: level(plan(half, y0, y1, r, 2), z)  # noqa: E731
    rows = [outline(*f["foot"], 1.6, L.LEVEL - 0.3), outline(*f["crest"], 1.0, f["top"] - 0.25), outline(f["crest"][0] - 0.3, f["crest"][1] + 0.3, f["crest"][2] - 0.3, 0.8, f["top"]),
            outline(s["x"], *s["y"], 0.4, f["top"]), outline(s["x"], *s["y"], 0.4, s["flap"] - 3.0)]
    return smoothed(tint(diced(strip("console", rows, m["case"], closed=True), (-25.0, 0.0, 25.0)), m["case"], "case"), 30.0)


def flap(m, way):
    """One of the slot's two flaps, its hinge the origin; way: 1 the front one, reaching back, -1 the back one."""
    s = L.SLOT
    y0, y1 = s["y"]
    reach, half = (y1 - y0) / 2, s["x"] - 0.15
    line = [(0.0, 0.0), (reach - 0.5, 0.0), (reach, -0.5), (reach, -1.2), (0.0, -1.2)]
    part = tint(solid("flap", [[(x, way * y, z) for y, z in line] for x in (-half, half)], m["case"]), m["case"], "flap")
    paint(part, m["case"], ATLAS.swatch("seam"), lambda c, n, name: way * c.y > reach - 0.4)
    return part, Vector((0.0, y0 if way > 0 else y1, s["flap"]))


def sockets(m):
    """What stands out of the band's back: the two aerial leads' jacks, the two cords' collars."""
    parts, b, turn = [], L.BACK, Matrix.Rotation(math.radians(-90.0), 4, "X")
    for x in b["jacks"]:
        parts.append((x, 6.4, "steel", [(5.0, 0.0), (5.0, 1.0), (3.6, 1.6), (3.6, 2.6), (2.0, 2.6), (2.0, 0.4), (0.0, 0.4)]))
    for x in b["cords"]:
        parts.append((x, b["z"], "cord", [(b["r"], 0.0), (b["r"], 1.6), (3.6, 4.2), (2.2, 4.4), (0.0, 4.4)]))
    out = []
    for x, z, tone, line in parts:
        part = tint(smoothed(lathe("socket", line, m["case"], 18), 40.0), m["case"], tone)
        part.data.transform(Matrix.Translation((x, L.DEPTH, z)) @ turn)
        out.append(part)
    return out


# ---- The controllers, in their own frame -----------------------------------------------------------------------------------------------

def docked(way):
    """Where a controller lies: its frame's place in the console's."""
    p = L.PAD
    return Matrix.Translation((way * p["x"], p["y"], p["z"])) @ Matrix.Rotation(math.radians(p["lean"]), 4, "X")


def slab(m, rows):
    """A block of a controller from outlines: (half its width, b0, b1, its corners, a height at (a, b)) each."""
    return tint(solid("controller", [bent(plan(half, b0, b1, r), h) for half, b0, b1, r, h in rows], m["case"]), m["case"], "pad")


def shell(m):
    """The controller's body: the joystick's block, the middle under the keypad with its rails, the head, the edges over the keypad."""
    mat, half, rail, (b0, b1), foot = m["case"], L.PAD["half"], L.PAD["rail"], L.PAD["b"], L.PAD["foot"]
    top, lip, (s0, s1), (low, high, _, inner) = L.BLOCK_TOP, L.LIP_TOP, L.SHOULDER, L.WINDOW
    flat = lambda c: lambda a, b: c  # noqa: E731
    under_ = lambda a, b: foot + (L.PAD["front"] - foot) * min(1.0, max(0.0, (s0 - b) / (s0 - b0)))  # noqa: E731
    (h0, hc), (h1, hd) = L.HEAD
    head = lambda drop: lambda a, b: min(hc, hc + (hd - hc) * (b - h0) / (h1 - h0)) - drop  # noqa: E731
    front = b0 + 3.8                                       # the front end slopes back as it rises
    parts = [slab(m, ((half - 0.6, b0 + 0.6, s0, 2.6, under_), (half, b0 + 0.3, s0, 3.0, flat(-9.4)), (half - 0.3, front - 1.0, s0, 3.0, flat(top - 1.6)), (half - 0.7, front - 0.3, s0, 2.8, flat(top - 0.5)), (half - 1.4, front + 0.6, s0, 2.4, flat(top)))),
             slab(m, ((half - 0.6, s1, b1 - 0.6, 2.6, flat(foot)), (half, s1, b1, 3.0, flat(-8.0)), (half - 0.3, s1, b1 - 0.4, 3.0, head(1.6)), (half - 0.7, s1, b1 - 0.7, 2.8, head(0.5)), (half - 1.4, s1, b1 - 1.4, 2.4, head(0.0)))),
             tint(box("rail", -rail, rail, s0 - 1.0, s1 + 1.0, foot, -0.05, mat), mat, "pad")]
    for way in (-1, 1):
        line = [(rail, -0.4), (rail - 0.2, 0.9), (rail - 0.9, 1.4), (inner, 0.0), (inner, -0.4)]
        parts.append(tint(solid("rail", [[(way * a, b, c) for a, c in line] for b in (s0 - 1.0, s1 + 1.0)], mat), mat, "pad"))
    for line in ([(s0 - 1.0, -0.4), (low, -0.4), (low, lip), (low - 2.7, top), (s0 - 1.0, top)], [(high, -0.4), (s1 + 1.0, -0.4), (s1 + 1.0, head(0.0)(0.0, s1 + 1.0)), (h0, top), (high, 0.0)]):
        parts.append(tint(prism_x("controller", line, -inner - 0.2, inner + 0.2, mat), mat, "pad"))
    return [smoothed(diced(p, (), spread(-80.0, 40.0, 24.0)), 42.0) for p in parts]


def faces(m, name):
    """What is printed on a controller: the keypad, its label, the strip across its front end."""
    low, high, _, inner = L.WINDOW
    keys = quads("keypad", [([(a, b, 0.02) for a, b in ((-inner, low - 0.4), (inner, low - 0.4), (inner, high + 0.4), (-inner, high + 0.4))], (0, 0, 1))], m["metal"])
    parts = [printed(diced(keys, (-24.0, 24.0), (-10.0, 12.0, 30.0)), m["metal"], "pad", lambda co: (co.x, co.y))]
    (h0, hc), (h1, hd) = L.HEAD
    fall = (hd - hc) / (h1 - h0)
    b0, b1 = L.LABEL["b"]
    plate = [(a, b, hc + fall * (b - h0) + ON) for a, b in plan(L.LABEL["half"], b0, b1, L.LABEL["r"])]
    parts.append(printed(quads("label", [(plate, (0, 0, 1))], m["metal"]), m["metal"], "label", lambda co: (co.x, co.y - b0)))
    end, (c0, c1) = L.PAD["b"][0], L.TAPE["up"]
    face = lambda c: end + 0.3 + (c + 9.4) / (L.BLOCK_TOP - 1.6 + 9.4) * 2.5 - ON  # noqa: E731
    half = L.TAPE["half"]
    strip_ = quads("tape", [([(-half, face(c0), c0), (half, face(c0), c0), (half, face(c1), c1), (-half, face(c1), c1)], (0, -1, 0))], m["case"])
    parts.append(printed(strip_, m["case"], name, lambda co: (co.x, co.z - c0 + 0.2)))
    return parts


def mound(m):
    """The raised ring round the disc and the rubber in it."""
    parts = [tint(smoothed(lathe("controller", list(L.DISC["mound"]), m["case"], 48), 40.0), m["case"], "pad"), tint(smoothed(lathe("rubber", list(L.DISC["rubber"]), m["case"], 48), 60.0), m["case"], "rubber")]
    well = [(17.6 * math.cos(2 * math.pi * k / 24), 17.6 * math.sin(2 * math.pi * k / 24), 3.0) for k in range(24)]
    parts.append(tint(quads("rubber", [(well, (0, 0, 1))], m["case"]), m["case"], "rubber"))
    for part in parts:
        part.data.transform(Matrix.Translation((0.0, L.DISC["b"], 0.0)))
    return parts


def stick(m):
    """The metal disc and the stick screwed into it, the disc's middle the origin."""
    r, s = L.DISC["r"], L.STICK
    ring = [(r * math.cos(2 * math.pi * k / 40), r * math.sin(2 * math.pi * k / 40), 0.0) for k in range(40)]
    parts = [printed(quads("disc", [(ring, (0, 0, 1))], m["metal"]), m["metal"], "disc", lambda co: (co.x, co.y)),
             tint(lathe("edge", [(r - 0.6, -2.4), (r, -1.6), (r, 0.0)], m["case"], 40), m["case"], "steel")]
    for name, tone, line, mat in (("collar", "collar", s["collar"], "case"), ("shaft", "steel", s["shaft"], "case"), ("grip", "grip", s["grip"], "case")):
        parts.append(tint(smoothed(lathe(name, list(line), m[mat], 20), 40.0), m[mat], tone))
    return join(parts, "stick"), Vector((0.0, L.DISC["b"], L.DISC["top"]))


def fire(m, way):
    """A red fire button along the controller's side, its face shaped for a fingertip."""
    half, (c0, c1) = L.PAD["rail"] - 0.6, L.FIRE["c"]
    line = [(half, L.FIRE["b"][0]), *[(L.PAD["half"] + out, b) for b, out in L.FIRE["out"]], (half, L.FIRE["b"][1])]
    return smoothed(tint(solid("fire", [[(way * a, b, c) for a, b in line] for c in (c0, c1)], m["case"]), m["case"], "red"), 30.0)


def controller(m, way):
    """A controller in its bay; the right one's stick is apart: (what stays, the stick and its place)."""
    name, frame = ("left", None, "right")[way + 1], docked(way)
    still = [*shell(m), *faces(m, name), *mound(m), fire(m, -1), fire(m, 1)]
    part, at = stick(m)
    if way < 0:
        part.data.transform(Matrix.Translation(at))
        still.append(part)
    else:
        part.data.transform(frame.to_3x3().to_4x4())
    for p in still:
        p.data.transform(frame)
    return still, (part, frame @ at)


def cord(m, way):
    """A controller's cord: out of its end, coiled behind the console and round to the band's back. A dark core closes the coil's gaps, which
    would break up into dots in the grid."""
    c, mat, frame = L.CORD, m["case"], docked(way)
    end = frame @ Vector((c["exit"], L.PAD["b"][1] - 0.6, -5.6))
    home = Vector((L.BACK["cords"][(way + 1) // 2], L.DEPTH + 3.0, L.BACK["z"]))
    line = paced([end, end + Vector((0.0, 7.0, 1.0)), *[Vector(p) for p in L.CORD_PATHS[(way + 1) // 2]], home + Vector((0.0, 8.0, -1.0)), home], c["pitch"] / c["steps"])
    normal, last, centre = Vector((0.0, 0.0, 1.0)), len(line), []
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, last - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        r = c["coil"] * smooth(phase(k, 24, 52)) * (1 - smooth(phase(k, last - 62, last - 34)))
        a = 2 * math.pi * k / c["steps"]
        centre.append(p + (normal * math.cos(a) + ahead.cross(normal) * math.sin(a)) * r)
    wire = tint(tube("cord", [*centre[:24:6], *centre[24:last - 34], *centre[last - 34::6]], c["wire"], c["sides"], mat), mat, "cord")
    collar = tint(smoothed(lathe("cord", [(5.2, 0.0), (5.2, 0.6), (3.4, 4.4), (2.2, 4.8)], mat, 16), 40.0), mat, "cord")
    collar.data.transform(Matrix.Translation(end) @ Matrix.Rotation(math.radians(-90.0), 4, "X"))
    return [wire, collar, tint(tube("core", line[46:last - 56:6], c["core"], 8, mat), mat, "core")]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its foot's middle the origin: a black case, its label on its front, its title on its end."""
    mat, (w, t, h), (lw, lh), (ew, eh) = m["case"], L.CART["size"], L.CART["label"], L.CART["end"]
    part = box("cartridge", -w / 2, w / 2, -t / 2, t / 2, 0.0, h, mat)
    bevel(part, 1.8, segments=2, angle=35)
    parts = [smoothed(tint(part, mat, "cart"), 40.0)]
    low = h - 3.6 - lh
    front = quads("front", [([(x, -t / 2 - ON, z) for x, z in ((-lw / 2, low), (lw / 2, low), (lw / 2, low + lh), (-lw / 2, low + lh))], (0, -1, 0))], mat)
    parts.append(printed(front, mat, "cart", lambda co: (co.x, co.z - low)))
    end = quads("end", [([(x, y, h + ON) for x, y in ((-ew / 2, -eh / 2), (ew / 2, -eh / 2), (ew / 2, eh / 2), (-ew / 2, eh / 2))], (0, 0, 1))], mat)
    parts.append(printed(end, mat, "end", lambda co: (co.x, co.y + eh / 2)))
    return join(parts, "cartridge"), Vector((0.0, sum(L.SLOT["y"]) / 2, L.FRAME["top"] + L.CART["out"] - h))


# ---- The light in it -------------------------------------------------------------------------------------------------------------------

WOOD_SIDES = (0.67, 0.58, 0.61)                            # the launcher's light from below reddens the band's front, so its wood is drawn yellower and lighter than it is; its other sides aren't


def in_bay(co):
    """Whether a point of the case is on a bay's floor or walls: with a controller in it, only the narrow gaps round it show."""
    return L.BLOCK - 0.1 < abs(co.x) < L.CHEEK + 0.1 and co.y > L.RIM - 0.1 and co.z < L.top_at(co.y) - 0.1


def lit(objects):
    """Bakes the way each part faces (colecovision_layout.plastic) over its shade: all of it into the plastic, little into the metal and the
    keypad. THIN's parts keep off black."""
    for obj in objects:
        mesh, name = obj.data, obj.name.split(".")[0]
        least = THIN.get(name, 0.0)
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            metal = mesh.materials[p.material_index].name == "metal"
            tone = WOOD_SIDES if name == "band" and p.normal.y > -0.6 else (1.0, 1.0, 1.0)
            for i in p.loop_indices:
                v, open_ = L.plastic(normals[i]), layer.data[i].color[0]
                v = (0.4 + 0.6 * open_) * (0.8 + 0.2 * v) if metal else max(open_ * v, least)
                if name == "console" and in_bay(mesh.vertices[mesh.loops[i].vertex_index].co):
                    v = max(v, 0.72)
                layer.data[i].color = (*(v * t for t in tone), 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------------

ABOVE = 62.0         # how far over its seat the cartridge waits


def cartridge_at(f):
    """How far the cartridge is over its seat, its turn and its size."""
    if f < 6 or f >= 226:
        return 0.0, 0.0, HIDDEN
    if f < 16:
        return ABOVE, 0.0, HIDDEN + (1 - HIDDEN) * back_out(phase(f, 6, 15))
    if f < 30:
        return ABOVE, 360.0 * smooth(phase(f, 15, 30)), 1.0
    if f < 44:
        return ABOVE * (1 - smooth(phase(f, 31, 44))), 0.0, 1.0
    if f < 202:
        return 0.0, 0.0, 1.0
    return ABOVE * ease_out(phase(f, 202, 216)), 0.0, max(HIDDEN, 1 - ease_in(phase(f, 214, 226)))


def flaps_down(over):
    """How far the flaps are pushed down, in degrees, by a cartridge this far over its seat."""
    foot = L.FRAME["top"] + L.CART["out"] - L.CART["size"][2] + over
    into, gap = L.SLOT["flap"] - foot, (L.SLOT["y"][1] - L.SLOT["y"][0] - L.CART["size"][1]) / 2
    return min(90.0, math.degrees(math.atan2(into, gap * 0.8))) if into > 0 else 0.0


def timeline(f):
    over, spin, size = cartridge_at(f)
    down = flaps_down(over) if size > HIDDEN else 0.0
    play = smooth(phase(f, 76, 86)) * (1 - smooth(phase(f, 172, 182)))
    round_ = 2 * math.pi * 3.0 * smooth(phase(f, 76, 182))
    swing = L.STICK["tip"] * play
    return {"cartridge": Pose(z=over, spin=spin, scale=size), "flap_front": Pose(pitch=-down), "flap_back": Pose(pitch=down),
            "power": Pose(*(PRESS * L.POWER["travel"] * max(tap(f, 50), tap(f, 190)))), "start": Pose(*(PRESS * 1.0 * tap(f, 64))),
            "lamp_lit": Pose() if 54 <= f < 194 else Pose(scale=HIDDEN),
            "stick": Pose(pitch=swing * math.cos(round_), roll=swing * math.sin(1.5 * round_ + 0.6))}


# ---- Main ------------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    atlas = bpy.data.images.load(os.path.join(images, "arcadia_print.png"))
    m = materials(dict(case=L.COLOURS["case"], metal=L.COLOURS["silver"]), ROUGHNESS, {name: atlas for name in ROUGHNESS})

    still = [case(m), band(m), *under(m), panel(m), slot(m), *sockets(m)]
    fixed = [cap(m, name) for name in ("reset", "select", "option")] + [lamp(m, "lamp", "ledOff")]
    for part, at in fixed:
        part.data.transform(Matrix.Translation(at))
        still.append(part)
    parts = {"cartridge": cartridge(m), "flap_front": flap(m, 1), "flap_back": flap(m, -1), "power": power(m), "start": cap(m, "start"), "lamp_lit": lamp(m, "lamp_lit", "ledOn", 0.12)}
    for way in (-1, 1):
        lying, free = controller(m, way)
        still += [*lying, *cord(m, way)]
        if way > 0:
            parts["stick"] = free
    for part, at in parts.values():
        part.location = at
    apart = ("cartridge", "lamp_lit")
    seated = [part for name, (part, _) in parts.items() if name not in apart]
    shade(still + seated, still + seated, reach=24.0, strength=0.8, rays=64, ground=L.GROUND)
    bare = [parts[name][0] for name in apart]
    shade(bare, bare, strength=0.0)
    lit(still + seated + bare[:1])
    whole = join(still, "arcadia")
    finish("arcadia", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, out, "Arcadia 2001", shaded=True)


if __name__ == "__main__":
    main()
