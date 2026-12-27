"""The console theme's Atari 7800 system model (godot/themes/console/models/systems/atari7800.glb): the North American Atari 7800 ProSystem
and its ProLine joystick, plugged in in front of it.

Built in Blender from the real one's measurements (atari7800_layout.py: its photographs' cameras solved with its shape). The slab is one
outline, rounded at the front and the back, run across its width, its ends chamfered; the brushed aluminium band lies in its top and folds
over the ends; the keys are blocks in a sunk strip; the vents are cut over the rounded back; it stands tipped on its base, whose skirt has
the joystick ports and the difficulty switches under the slab's overhang. The joystick is lofted along its length: its aluminium plate,
the ribs behind the stick, the stick on its metal shaft in its well, and the orange fire buttons on both sides.

Black plastic loses its shape on a dark grid, so the way each face turns to the light (atari7800_layout.plastic) and the shade in the
hollows (relief.shade) are baked into the vertex colours. The only light is the real one's, the red power light in its hole beside POWER.

A node tree (card.finish()): the root holding the set; the set holding the cartridge (home in its slot, shrunk to nothing), POWER, RESET,
the lit power light (shrunk to nothing), the joystick's stick and its near fire button.

The `focused` clip (8 s, looping) plays a cartridge: it drops into the slot, POWER goes in and its light comes on, RESET starts the game;
the stick is swung about and the fire button pressed. Then POWER again, the light goes out, and the cartridge rises out and goes.

Two materials (case, metal) and one texture, within the system model budget. Run from the repo root:

    python tools/console-models/atari7800_print.py <images>
    blender --background --python tools/console-models/atari7800.py -- <images> godot/themes/console/models/systems/atari7800.glb
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atari7800_layout as L  # noqa: E402
import plugs  # noqa: E402
from amiga import paint, solid  # noqa: E402
from card import Atlas, coloured, curve, finish, materials, smoothed  # noqa: E402
from clip import HIDDEN, Pose, back_out, ease_in, ease_out, phase, smooth  # noqa: E402
from fds_kit import inset, rect, soft, spread  # noqa: E402
from mega_drive_cartridge import bevel, box, join  # noqa: E402
from nes_kit import CutSheet, quads, well  # noqa: E402
from relief import inside, lathe, shade, strip  # noqa: E402

ROUGHNESS = dict(case=0.5, metal=0.42)
ATLAS = Atlas(L.ATLAS, L.REGIONS, L.SWATCHES)
PLASTIC = {"case", "gloss", "knob", "cable", "cart"}   # the tones light is baked into in full
ON = 0.06                                                   # how far what lies on a face stands out of it
# The slab's frame, tipped about the legs' feet, onto the table.
SETTLE = Matrix.Translation((0.0, L.PIVOT[0], 0.0)) @ Matrix.Rotation(math.radians(L.TILT), 4, "X") @ Matrix.Translation((0.0, -L.PIVOT[0], -L.PIVOT[1]))
UP = (SETTLE.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()    # out of the slab's top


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


def sheet(name, rows, mat, tone, way, angle=40.0, closed=False):
    """A surface through rows of points, facing the way way(centre) points, smooth up to angle."""
    obj = strip(name, rows, mat, closed=closed)
    face = obj.data.polygons[len(obj.data.polygons) // 2]
    if face.normal.dot(Vector(way(face.center))) < 0:
        obj = strip(name, rows[::-1], mat, closed=closed)
    return tint(smoothed(obj, angle), mat, tone)


# ---- The slab, in its own frame --------------------------------------------------------------------------------------------------

def away(c):
    """Out of the slab's middle."""
    return 0.0, c.y - 107.0, c.z + 15.0


def outline():
    """The slab's outline, (y, z), anticlockwise seen from its right end: its front down, its underside, its back up, its top."""
    (b0, b1), s1 = L.BAND, L.STRIP["y"][1]
    return [*L.FRONT, *[(y, -31.0) for y in (60.0, 100.0, 140.0)], *L.BACK, (b1, 0.0), (b0, 0.0), (s1, 0.0)]


def silver(c):
    return L.BAND[0] < c.y < L.BAND[1] and c.z > -3.0


def deck(m):
    """The flat top round the cartridge slot, the band lying in it."""
    mat, metal, x = m["case"], m["metal"], L.FLAT
    (b0, b1), s1, back = L.BAND, L.STRIP["y"][1], L.BACK[-1][0]
    (k0, k1), half = L.SLOT["y"], L.SLOT["x"]
    parts = []
    grid = lambda ys: [[(u, y, 0.0) for u in spread(-x, x, 22.0)] for y in ys]  # noqa: E731
    parts.append(sheet("deck", grid(spread(s1, b0, 16.0)), mat, "case", lambda c: (0, 0, 1)))
    x0, x1 = L.LETTERS
    for name, a, b in (("band", -x, x0), ("letters", x0, x1), ("band", x1, x)):
        piece = quads("band", [([(a, b0, 0.0), (b, b0, 0.0), (b, b1, 0.0), (a, b1, 0.0)], (0, 0, 1))], metal)
        parts.append(printed(piece, metal, name, lambda co: (co.x, co.y), lambda c, n, kind: True))
    plan, hole = rect(-x, x, b1, back), soft(-half, half, k0, k1, L.SLOT["r"], 3)
    keep = lambda u, v: inside(plan, u, v) and not inside(hole, u, v)  # noqa: E731
    behind = CutSheet()
    behind.cut([(plan, True), (hole, True)] + [([(u, b1), (u, back)], False) for u in (-110.0, -80.0, -55.0, 55.0, 80.0, 110.0)], lambda u, v: 0.0)
    parts.append(tint(behind.build("deck", keep, mat), mat, "case"))
    return parts + well(hole, lambda u, v, h: (u, v, h), L.SLOT["deep"], mat, "gloss", "dark", tint=tint)


def rounds(m):
    """The rounded front, the underside, and the rounded back with its vents cut through it."""
    mat, x, v = m["case"], L.FLAT, L.VENTS
    across = spread(-x, x, 20.0)
    wrap = lambda line, columns: [[(u, y, z) for u in columns] for y, z in line]  # noqa: E731
    parts = [sheet("front", wrap(L.FRONT, across), mat, "case", away), sheet("under", wrap([L.FRONT[-1], (100.0, -31.0), L.BACK[0]], [-x, 0.0, x]), mat, "gloss", away)]
    low, arc = L.BACK[:5], L.BACK[4:]
    parts.append(sheet("low", wrap(low, across), mat, "case", away))
    left, right = v["first"], v["first"] + v["pitch"] * (v["count"] - 1) + v["width"]
    for a, b in ((-x, left), (right, x)):
        parts.append(sheet("back", wrap(arc, spread(a, b, 20.0)), mat, "case", away))
    middle = Vector((0.0, 192.0, -15.0))
    sunk = [(y, z) if k in (0, len(arc) - 1) else tuple((Vector((0.0, y, z)) + (middle - Vector((0.0, y, z))).normalized() * v["deep"]).yz) for k, (y, z) in enumerate(arc)]
    for k in range(v["count"]):
        a = v["first"] + k * v["pitch"]
        b, c = a + v["width"], a + v["pitch"]
        parts.append(sheet("vent", wrap(sunk, [a, b]), mat, "dark", away))
        if k < v["count"] - 1:
            parts.append(sheet("bar", wrap(arc, [b, c]), mat, "case", away))
        for u, way in ((a, 1.0), (b, -1.0)):
            parts.append(sheet("cheek", [[(u, y, z) for y, z in line] for line in (sunk, arc)], mat, "dark", lambda c, way=way: (way, 0, 0)))
    seam = [(y, z) for y, z in ((7.42, L.SEAM + 0.3), (7.36, L.SEAM - 0.3))], [(y, z) for y, z in ((208.12, L.SEAM + 0.3), (207.98, L.SEAM - 0.3))]
    parts += [sheet("seam", wrap(line, [-x, x]), mat, "gloss", away) for line in seam]
    return parts


def ends(m):
    """The slab's two ends: the chamfer all round them, the band folded over it, the flat of the end and the seam along it."""
    mat, metal, ring = m["case"], m["metal"], outline()
    inner = [tuple(p) for p in inset(ring, L.END - L.FLAT)]
    parts = []
    for way in (-1, 1):
        chamfer = sheet("chamfer", [[(way * L.FLAT, y, z) for y, z in ring], [(way * L.END, y, z) for y, z in inner]], mat, "case",
                        lambda c, way=way: (way, *away(c)[1:]), closed=True)
        parts.append(printed(chamfer, metal, "band", lambda co: (co.x + (3.5 if co.x > L.FLAT + 1 else -3.5 if co.x < -L.FLAT - 1 else 0.0), co.y),
                             lambda c, n, kind: silver(c)))
        parts.append(tint(quads("end", [([(way * L.END, y, z) for y, z in inner], (way, 0, 0))], mat), mat, "case"))
        parts.append(tint(quads("end_seam", [([(way * (L.END + ON), y, z) for y, z in rect(10.0, 205.6, L.SEAM - 0.35, L.SEAM + 0.35)], (way, 0, 0))], mat), mat, "gloss"))
    return parts


def block(m, a, b):
    """A block of the strip from a to b across, its origin at its foot's middle, its edges bevelled."""
    (y0, y1), gap = L.STRIP["y"], 0.22
    half, deep = (b - a) / 2 - gap, (y1 - y0) / 2 - 0.12
    part = box("key", -half, half, -deep, deep, 0.0, L.STRIP["deep"] - L.STRIP["keys"], m["case"])
    bevel(part, 0.3, segments=1)
    return tint(smoothed(part, 30.0), m["case"], "gloss")


def key(m, name):
    a, b = L.KEYS[name]
    part = block(m, a, b)
    return printed(part, m["case"], name, lambda co: (co.x + (a + b) / 2, co.y + sum(L.STRIP["y"]) / 2), lambda c, n, kind: n.z > 0.95)


def strip_at(name):
    a, b = L.KEYS[name]
    return Vector(((a + b) / 2, sum(L.STRIP["y"]) / 2, -L.STRIP["deep"]))


def keys(m):
    """The sunk strip along the front: its floor and walls, the blank blocks, PAUSE and SELECT, and the power light's hole."""
    mat, x, (y0, y1), deep = m["case"], L.FLAT, L.STRIP["y"], L.STRIP["deep"]
    edge = L.FRONT[0][1]
    floor = [([(-x, y0, -deep), (x, y0, -deep), (x, y1, -deep), (-x, y1, -deep)], (0, 0, 1)), ([(-x, y1, -deep), (x, y1, -deep), (x, y1, 0), (-x, y1, 0)], (0, -1, 0)),
             ([(-x, y0, -deep), (x, y0, -deep), (x, y0, edge), (-x, y0, edge)], (0, 1, 0)),
             *[([(way * x, y0, -deep), (way * x, y1, -deep), (way * x, y1, 0), (way * x, y0, edge)], (-way, 0, 0)) for way in (-1, 1)]]
    parts = [tint(quads("strip", floor, mat), mat, "dark")]
    spans = [(-x, L.KEYS["power"][0]), (L.KEYS["power"][1], L.KEYS["pause"][0]), (L.KEYS["pause"][1], L.KEYS["select"][0]),
             (L.KEYS["select"][1], L.KEYS["reset"][0]), (L.KEYS["reset"][1], x)]
    for a, b in spans:
        part = block(m, a, b)
        part.data.transform(Matrix.Translation(((a + b) / 2, (y0 + y1) / 2, -deep)))
        parts.append(part)
    for name in ("pause", "select"):
        part = key(m, name)
        part.data.transform(Matrix.Translation(strip_at(name)))
        parts.append(part)
    parts.append(tint(disc("hole", L.LIGHT["r"] + 0.35, -L.STRIP["keys"] + ON, mat), mat, "dark"))
    return parts


def disc(name, r, z, mat, at=None):
    x, y = at or (L.LIGHT["x"], sum(L.STRIP["y"]) / 2)
    return quads(name, [([(x + r * math.cos(math.pi * k / 8), y + r * math.sin(math.pi * k / 8), z) for k in range(16)], (0, 0, 1))], mat)


def light(m):
    part = tint(disc("light", L.LIGHT["r"], 0.0, m["case"], (0.0, 0.0)), m["case"], "red")
    part.data.transform(SETTLE.to_3x3().to_4x4())
    return part, SETTLE @ Vector((L.LIGHT["x"], sum(L.STRIP["y"]) / 2, -L.STRIP["keys"] + 2 * ON))


# ---- The base, on the table ------------------------------------------------------------------------------------------------------

def under(y):
    """The slab's underside over the table, a little inside it."""
    return (SETTLE @ Vector((0.0, y, -29.0))).z


def base(m):
    """The base: its skirt with the ports and the switches, its sides, the sunk panel and the legs behind, the bar between them."""
    mat, b = m["case"], L.BASE
    (tf, tb), (ff, fb), (yt, yf), (bt, bf) = b["top"], b["foot"], b["front"], b["back"]
    port, (sw, sh) = L.PORTS, L.SWITCHES["size"]
    high = under(yt)
    d = [[(way * port["x"] + x, port["z"] + z) for x, z in plugs.d_outline(port["top"], port["bottom"], port["h"], 2.0)] for way in (-1, 1)]
    holes = d + [rect(x - sw / 2, x + sw / 2, L.SWITCHES["z"] - sh / 2, L.SWITCHES["z"] + sh / 2) for x in L.SWITCHES["x"]]
    face = [(-ff, 0.0), (ff, 0.0), (tf, high), (-tf, high)]
    keep = lambda u, v: inside(face, u, v) and not any(inside(h, u, v) for h in holes)  # noqa: E731
    skirt = CutSheet()
    skirt.cut([(face, True)] + [(h, True) for h in holes] + [([(x, 0.0), (x, high)], False) for x in (-80.0, -62.0, 0.0, 62.0, 80.0)], lambda u, v: 0.0)
    stand = lambda u, v, h=0.0: (u, yf + (yt - yf) * v / high - h, v)  # noqa: E731
    parts = [tint(skirt.build("skirt", keep, mat, stand), mat, "case")]
    for hole in holes:
        parts += well(hole, lambda u, v, h: stand(u, v, h), 5.0, mat, "dark", "dark", tint=tint)
    for x in L.SWITCHES["x"]:
        knob = box("switch", x - 3.4, x + 0.4, yf - 0.6, yf + 4.0, L.SWITCHES["z"] - 2.4, L.SWITCHES["z"] + 2.4, mat)
        parts.append(tint(knob, mat, "gloss"))
    rows = spread(0.0, 1.0, 0.2)
    for way in (-1, 1):
        side = [[(way * (f0 + (f1 - f0) * t), y0 + (y1 - y0) * t, z) for t, y0, y1, z in
                 [(t, a, c, 0.0 if low else under(a + (c - a) * t)) for t in rows]] for low, f0, f1, a, c in ((True, ff, fb, yf, bf), (False, tf, tb, yt, bt))]
        parts.append(sheet("side", side, mat, "case", lambda c, way=way: (way, 0, 0.2)))
    top, px, z0, py, leg = under(bt), L.PANEL["x"], L.PANEL["z"], L.PANEL["y"], L.LEG
    lean = lambda x, z: (x, bf + (bt - bf) * z / top, z)  # noqa: E731
    rear = [([lean(way * x, z) for x, z in shape], (0, 1, -0.4)) for way in (-1, 1) for shape in
            ([(leg, 0.0), (fb, 0.0), (tb, top), (px[0], top), (px[1], z0), (leg + 1.0, z0 - 4.0)],)]
    rear.append(([lean(-px[1], z0), lean(px[1], z0), lean(leg + 1.0, z0 - 4.0), lean(-leg - 1.0, z0 - 4.0)], (0, 1, -0.4)))
    rear += [([(-px[1], py, z0), (px[1], py, z0), (px[0], py, top), (-px[0], py, top)], (0, 1, 0)),
             ([lean(-px[1], z0), lean(px[1], z0), (px[1], py, z0), (-px[1], py, z0)], (0, 0, 1))]
    rear += [([lean(way * px[1], z0), lean(way * px[0], top), (way * px[0], py, top), (way * px[1], py, z0)], (-way, 0, 0.3)) for way in (-1, 1)]
    rear += [([(way * leg, 60.0, 0.0), lean(way * leg, 0.0), lean(way * (leg + 1.0), z0 - 4.0), (way * leg, 60.0, z0 - 4.0)], (-way, 0, 0)) for way in (-1, 1)]
    parts.append(tint(quads("rear", rear, mat), mat, "case"))
    foot = [([(way * leg, 60.0, 0.0), (way * fb, 60.0, 0.0), (way * fb, bf, 0.0), (way * leg, bf, 0.0)], (0, 0, -1)) for way in (-1, 1)]
    foot += [([(-ff, yf, 0.0), (ff, yf, 0.0), (ff, 60.0, 0.0), (-ff, 60.0, 0.0)], (0, 0, -1)),
             ([(-leg, 60.0, z0 - 4.0), (leg, 60.0, z0 - 4.0), lean(leg, z0 - 4.0), lean(-leg, z0 - 4.0)], (0, 0, -1)),
             ([(-leg, 60.0, 0.0), (leg, 60.0, 0.0), (leg, 60.0, z0 - 4.0), (-leg, 60.0, z0 - 4.0)], (0, 1, 0))]
    parts.append(tint(quads("foot", foot, mat), mat, "gloss"))
    bar = box("bar", -L.BAR["x"], L.BAR["x"], *L.BAR["y"], *L.BAR["z"], mat)
    bevel(bar, 1.0, segments=1)
    return parts + [tint(bar, mat, "case")] + sockets(m, py)


def sockets(m, y):
    """What is in the panel behind: the vents, the power and channel sockets, and the aerial's brass one."""
    mat, at = m["case"], y + ON
    slots = [rect(x - 1.5, x + 1.5, 23.0, 33.0) for start in (33.0, -13.0) for x in [start - 4.9 * k for k in range(8)]]
    slots += [rect(62.0, 73.0, 21.0, 31.0), rect(-62.0, -49.0, 26.0, 33.0)]
    parts = [tint(quads("vents", [([(x, at, z) for x, z in shape], (0, 1, 0)) for shape in slots], mat), mat, "dark")]
    for tone, r0, r1, out in (("brass", 5.2, 5.2, 8.0), ("dark", 3.0, 3.0, 8.0 + ON)):
        ring = lambda r, h: [(-84.0 + r * math.cos(math.pi * k / 8), y + h, 29.0 + r * math.sin(math.pi * k / 8)) for k in range(16)]  # noqa: E731
        parts.append(tint(smoothed(solid("aerial", [ring(r0, 0.0), ring(r1, out)], mat), 40.0), mat, tone))
    return parts


# ---- The joystick, in its own frame ----------------------------------------------------------------------------------------------

PAD = Matrix.Translation((*L.seen(*L.PAD_AT), 0.0)) @ Matrix.Rotation(math.radians(L.PAD_TURN), 4, "Z")


def loft(m):
    """Its body: a section at each step of its length, the sides falling out to the seam."""
    p, mat = L.PAD, m["case"]
    half, flat = p["half"], p["flat"]
    xs = [0.0, 2.4, 20.0, 40.0, 60.0, 81.0, 98.0, 115.0, 132.0, 148.0, 152.5]
    rings = []
    for k, x in enumerate(xs):
        z, end = L.pad_top(x), 1.6 if k in (0, len(xs) - 1) else 0.0
        a, b, side = half - end, flat - end, 0.52 * z
        rings.append([(x, y, h) for y, h in ((-a + 1.6, 0.0), (a - 1.6, 0.0), (a, 1.8), (a, side), (b + 0.8, z - 1.0), (b - 0.4, z), (-b + 0.4, z),
                                              (-b - 0.8, z - 1.0), (-a, side), (-a, 1.8))])
    body = tint(smoothed(solid("joystick", rings, mat), 32.0), mat, "case")
    line = [[(x, way * (half + ON), 0.40 * L.pad_top(x) + d) for x in xs[1:-1]] for way in (-1, 1) for d in (0.0, 0.5)]
    return [body] + [sheet("pad_seam", line[k:k + 2], mat, "gloss", lambda c: (0, c.y, 0)) for k in (0, 2)]


def pad(m):
    """What stands still on the joystick: its body, plate, well and ribs, and the far fire button."""
    mat, metal, plate, w, ribs = m["case"], m["metal"], L.PLATE, L.WELL, L.RIBS
    parts = loft(m)
    (p0, p1), h = plate["x"], plate["half"]
    xs = [p0, 2.4, *spread(20.0, p1, 21.0)]
    face = sheet("plate", [[(x, y, L.pad_top(x) + 0.35) for x in xs] for y in (-h, h)], metal, "silver", lambda c: (0, 0, 1))
    parts.append(printed(face, metal, "plate", lambda co: (co.x, co.y), lambda c, n, kind: True))
    lip = [([(p0, -h, L.pad_top(p0) + 0.35), (p0, h, L.pad_top(p0) + 0.35), (-0.3, h, 10.6), (-0.3, -h, 10.6)], (-1, 0, 0.4))]
    lip += [([(a, way * h, L.pad_top(a) - 0.1), (b, way * h, L.pad_top(b) - 0.1),
              (b, way * h, L.pad_top(b) + 0.35), (a, way * h, L.pad_top(a) + 0.35)], (0, way, 0)) for way in (-1, 1) for a, b in zip(xs, xs[1:])]
    parts.append(tint(quads("lip", lip, metal), metal, "silver"))
    (x0, x1), wh, (f0, f1, fh) = w["x"], w["half"], w["floor"]
    outer = [(x, y, L.pad_top(x) + 0.05) for x, y in rect(x0, x1, -wh, wh)]
    rim = [(x, y, L.pad_top(x) + w["rim"]) for x, y in rect(x0 + 3.5, x1 - 3.0, -11.6, 11.6)]
    floor = [(x, y, L.pad_top(x) + 0.2) for x, y in rect(f0, f1, -fh, fh)]
    faces = lambda low, high, way: [([low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]], way) for k in range(4)]  # noqa: E731
    parts.append(tint(quads("rim", faces(outer, rim, (0, 0, 1)), mat), mat, "case"))
    parts.append(tint(quads("well", faces(rim, floor, (0, 0, 1)), mat), mat, "gloss"))
    parts.append(tint(quads("floor", [(floor, (0, 0, 1))], mat), mat, "dark"))
    (r0, r1), n = ribs["x"], ribs["count"]
    step = (r1 - r0) / n
    bars = []
    for k in range(n):
        a, b = r0 + step * (k + 0.2), r0 + step * (k + 0.8)
        line = [(a, 0.1), (a + 0.25, 1.0), (b - 0.25, 1.0), (b, 0.1)]
        rows = [[(x, y, L.pad_top(x) + z) for y in (-ribs["half"], ribs["half"])] for x, z in line]
        bars.append(sheet("rib", rows, mat, "case", lambda c: (0, 0, 1), 20.0))
        bars.append(tint(quads("rib_end", [([(x, way * ribs["half"], L.pad_top(x) + z) for x, z in line], (0, way, 0)) for way in (-1, 1)], mat), mat, "case"))
    parts.append(tint(quads("gaps", [([(x, y, L.pad_top(x) + 0.08) for x, y in rect(r0, r1, -ribs["half"], ribs["half"])], (0, 0, 1))], mat), mat, "dark"))
    parts += bars
    far, at = fire(m, 1)
    far.data.transform(Matrix.Translation(at))
    parts.append(far)
    return parts


def fire(m, way):
    """An orange fire button on a side (way 1 its left): a chamfered block standing out of it, and where it goes."""
    mat, (y0, y1, y2) = m["case"], L.FIRE["y"]
    line = list(L.FIRE["outline"])
    small = [tuple(p) for p in inset(line, L.FIRE["inset"])]
    at = Vector((133.0, way * y0, 19.0))
    rings = [[(x, way * y, z) for x, z in shape] for shape, y in ((line, y0), (line, y1), (small, y2))]
    part = tint(smoothed(solid("fire", rings, mat), 20.0), mat, "orange")
    part.data.transform(Matrix.Translation(-at))
    return part, at


def stick(m):
    """The stick, its origin at its foot in the well: its metal, its shaft and its fluted knob, leaning square to the plate."""
    mat, metal, s = m["case"], m["metal"], L.STICK
    r, top = s["metal"]
    parts = [tint(smoothed(lathe("metal", [(r, 0.0), (r, top + 0.5)], metal, 16), 40.0), metal, "metal"),
             tint(smoothed(lathe("shaft", list(s["shaft"]), mat, 20), 40.0), mat, "knob"),
             tint(smoothed(lathe("knob", list(s["knob"]), mat, 36), 34.0), mat, "knob")]
    for k in range(24):
        a = 2 * math.pi * (k // 4 + (k % 4 - 1.5) * 0.15) / 6
        turn = Matrix.Rotation(a, 4, "Z")
        rings = [[turn @ Vector((d, w, z)) for d, w in ((r_ - 0.5, -0.45), (r_ + 0.7, -0.35), (r_ + 0.7, 0.35), (r_ - 0.5, 0.45))] for r_, z in ((15.7, 36.0), (13.9, 48.6))]
        parts.append(tint(solid("ridge", rings, mat), mat, "knob"))
    part = join(parts, "stick")
    part.data.transform(PAD.to_3x3().to_4x4() @ Matrix.Rotation(math.radians(s["lean"]), 4, "Y"))
    return part, PAD @ Vector((s["x"], 0.0, L.pad_top(s["x"]) + 0.2))


def lead(m):
    """The joystick's lead: its relief behind it, the cable, and the plug in the left port, ridged across its top."""
    mat = m["case"]
    tone = lambda name: lambda o: tint(o, mat, name)  # noqa: E731
    ribs = [(2.6, 4.6), (1.2, 4.6), (1.2, 3.4), (2.4, 4.3), (1.2, 4.3), (1.2, 3.1), (2.4, 3.9), (1.2, 3.9), (1.2, 2.9), (2.6, 3.4), (0.0, 2.2)]
    relief, end = plugs.ribbed("relief", -1.0, ribs, None)
    behind, start, back = plugs.place([(tone("cable"), relief)], end, mat, PAD @ Vector((152.5, L.LEAD["y"], L.LEAD["z"])), PAD.to_3x3() @ Vector((1.0, 0.0, 0.0)))
    parts, end = plugs.cx40(tone("case"))
    ridge = lambda at: plugs.along("ridge", [(y, [(x, z + 5.7) for x, z in plugs.rect(13.0, 0.9, 0.3, 1)]) for y in (at, at + 1.0)], None)  # noqa: E731
    parts += [(tone("gloss"), ridge(at)) for at in (6.0, 9.0, 12.0, 15.0, 18.0, 21.0, 24.0)]
    front = L.BASE["front"]
    plug, tip, out = plugs.place(parts, end, mat, Vector((-L.PORTS["x"], front[0] + 0.6, L.PORTS["z"])), (0.0, -1.0, 0.0))
    path = [tip, tip + out * 5.0 + Vector((0.6, 0.0, -1.5)), *[Vector((*L.seen(x, y), z)) for x, y, z in L.CABLE], start + back * 5.0, start]
    line, normal, rings = [Vector(p) for p in curve(path, 6)], Vector((0.0, 0.31, 0.95)), []
    for k, p in enumerate(line):
        ahead = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        normal = (normal - ahead * normal.dot(ahead)).normalized()
        across = ahead.cross(normal)
        rings.append([tuple(p + (normal * math.cos(a) + across * math.sin(a)) * L.CABLE_R) for a in [2 * math.pi * j / 9 for j in range(9)]])
    cable = tint(smoothed(strip("cable", rings, mat, closed=True), 70.0), mat, "cable")
    return [smoothed(part, 40.0) for part in behind + plug] + [cable]


# ---- The cartridge ---------------------------------------------------------------------------------------------------------------

def cartridge(m):
    """The cartridge, its foot's middle at its origin, standing square to the slab, its label on its front near its top."""
    mat, (w, t, h), (lw, lh) = m["case"], L.CART["size"], L.CART["label"]
    shell = box("cartridge", -w / 2, w / 2, -t / 2, t / 2, 0.0, h, mat)
    bevel(shell, 1.6, segments=2)
    tint(smoothed(shell, 35.0), mat, "cart")
    z1 = h - 5.0
    face = quads("label", [([(-lw / 2, -t / 2 - ON, z1 - lh), (lw / 2, -t / 2 - ON, z1 - lh), (lw / 2, -t / 2 - ON, z1), (-lw / 2, -t / 2 - ON, z1)], (0, -1, 0))], mat)
    printed(face, mat, "label", lambda co: (co.x, co.z - z1 + lh), lambda c, n, kind: True)
    part = join([shell, face], "cartridge")
    part.data.transform(SETTLE.to_3x3().to_4x4())
    return part, SETTLE @ Vector((0.0, sum(L.SLOT["y"]) / 2, -L.CART["sunk"]))


# ---- The light in it -------------------------------------------------------------------------------------------------------------

def tone_at(mesh, polygon):
    """The swatch a face is coloured from, or None for one that takes its colour from a region."""
    uv = mesh.uv_layers.active.data[polygon.loop_indices[0]].uv
    x, y = uv[0] * L.ATLAS, (1 - uv[1]) * L.ATLAS
    return next((name for name, at in L.SWATCHES.items() if abs(at[0] - x) < 2 and abs(at[1] - y) < 2), None)


def lit(objects):
    """Bakes the way each part faces (atari7800_layout.plastic) over its shade: all of it into the plastic, less into the rest."""
    for obj in objects:
        mesh = obj.data
        layer, normals = mesh.color_attributes["Shade"], [tuple(n.vector) for n in mesh.corner_normals]
        for p in mesh.polygons:
            full = tone_at(mesh, p) in PLASTIC
            for i in p.loop_indices:
                v = L.plastic(normals[i])
                v = layer.data[i].color[0] * (v if full else 0.6 + 0.4 * v)
                layer.data[i].color = (v, v, v, 1.0)


# ---- The focused clip ------------------------------------------------------------------------------------------------------------

DROP = 92.0          # how far over its seat the cartridge appears


def along(d, **pose):
    """A pose moved d along the slab's normal."""
    return Pose(x=UP.x * d, y=UP.y * d, z=UP.z * d, **pose)


def tap(f, f0, hold=2):
    """A press at f0: down in three frames, held, back up in four."""
    return smooth(phase(f, f0, f0 + 3)) * (1 - smooth(phase(f, f0 + 3 + hold, f0 + 7 + hold)))


def cartridge_at(f):
    """The cartridge's pose: it appears over the slot, drops in, stays while the game is played, rises out and goes."""
    if f < 8 or f >= 226:
        return Pose(scale=HIDDEN)
    if f < 18:
        return along(DROP, scale=HIDDEN + (1 - HIDDEN) * back_out(phase(f, 8, 16)))
    if f < 30:
        return along(DROP * (1 - ease_in(phase(f, 18, 30))))
    if f < 206:
        return Pose()
    return along(DROP * ease_out(phase(f, 206, 218)), scale=max(HIDDEN, 1 - ease_in(phase(f, 214, 226))))


def timeline(f):
    t = phase(f, 70, 190)
    k = 15.0 * math.sin(math.pi * t)
    side = PAD.to_3x3() @ Vector((0.0, 1.0, 0.0))
    pushed = 2.2 * max(tap(f, f0) for f0 in (88, 106, 124, 142, 160, 176))
    return {"cartridge": cartridge_at(f), "power": along(-0.7 * max(tap(f, 38), tap(f, 198))), "reset": along(-0.7 * tap(f, 56)),
            "power_light": Pose() if 42 <= f < 202 else Pose(scale=HIDDEN),
            "stick": Pose(pitch=k * math.sin(2 * math.pi * 3.0 * t), roll=k * math.cos(2 * math.pi * 2.0 * t)),
            "fire": Pose(x=side.x * pushed, y=side.y * pushed)}


# ---- Main ------------------------------------------------------------------------------------------------------------------------

def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    images, path = os.path.abspath(args[0]), os.path.abspath(args[1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = L.FPS
    image = bpy.data.images.load(os.path.join(images, "atari7800_print.png"))
    m = materials({n: "#FFFFFF" for n in ROUGHNESS}, ROUGHNESS, dict.fromkeys(ROUGHNESS, image))

    slab, still = deck(m) + rounds(m) + ends(m) + keys(m), pad(m)
    for part in slab:
        part.data.transform(SETTLE)
    for part in still:
        part.data.transform(PAD)
    everything = slab + base(m) + still + lead(m)
    parts = {"cartridge": cartridge(m), "power_light": light(m), "stick": stick(m)}
    for name in ("power", "reset"):
        part = key(m, name)
        part.data.transform(SETTLE.to_3x3().to_4x4())
        parts[name] = (part, SETTLE @ strip_at(name))
    near, at = fire(m, -1)
    near.data.transform(PAD.to_3x3().to_4x4())
    parts["fire"] = (near, PAD @ at)
    for part, where in parts.values():
        part.location = where
    bare = ("cartridge", "power_light")
    resting = [spec[0] for name, spec in parts.items() if name not in bare]
    shade(everything + resting, everything + resting, reach=24.0, strength=0.6, rays=56, ground=0.0)
    shade([parts[name][0] for name in bare], [], strength=0.0)
    lit(everything + resting + [parts["cartridge"][0]])
    whole = join(everything, "atari7800")
    finish("atari7800", whole, parts, timeline, L.LENGTH, L.YAW, L.PITCH, path, "Atari 7800", shaded=True)


if __name__ == "__main__":
    main()
